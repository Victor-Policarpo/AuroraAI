# AuroraAI Support Service

AuroraAI is an independent Python microservice providing AI-powered customer support for **AuroraWebStore**, an online storefront for digital games and software licenses.

Built with **FastAPI**, **LangGraph**, **LangChain**, and **PostgreSQL with PGVector**, it combines a stateful tool-calling support agent, Retrieval-Augmented Generation (RAG) over official store policies, and REST integration with the AuroraWebStore backend.

## Features

- **Stateful Customer Support Agent (`POST /api/v1/chat`)**
  - Orchestrated with a LangGraph `StateGraph` (`agent` → `tools` → `agent`, with a `fallback` node).
  - Enforces anti-hallucination and privacy guardrails, tool-step limits (`MAX_TOOL_STEPS_PER_TURN = 4`), and automatic language matching.
  - Supports human-support escalation through the `[FALLBACK]` marker.
  - Provides a configurable support contact message using `SUPPORT_EMAIL`.

- **RAG Knowledge Base (`POST /api/v1/knowledge/documents`, `DELETE /api/v1/knowledge/documents/{filename}`)**
  - Supports Markdown (`.md`, `.markdown`) and PDF (`.pdf`) document ingestion.
  - Implements section-aware text splitting and document upsert/deletion by filename.
  - Stores embeddings in PostgreSQL through PGVector (`aurora_store_policies` collection).
  - Retrieves relevant chunks using a minimum similarity threshold of `0.60` and category filtering (`refund`, `activation`, `payments`, `general`, or `all`).

- **AuroraWebStore Backend Integration**
  - Uses an asynchronous `httpx` client authenticated through `X-Internal-Api-Key`.
  - Supports catalog searches, system requirements retrieval, and customer order lookups.
  - Includes HTML sanitization for externally retrieved system requirements.
  - Provides a built-in mock mode (`AURORA_USE_MOCK=true`) for local development without a live AuroraWebStore backend.

- **PostgreSQL Session Persistence**
  - Uses LangGraph's `AsyncPostgresSaver` checkpointer backed by `psycopg_pool.AsyncConnectionPool`.
  - Tracks session activity in the `chat_sessions` table.
  - Implements a 4-hour inactivity TTL and a 12-hour absolute TTL.
  - Runs a background session-cleanup worker every 15 minutes.

- **Pluggable LLM and Embedding Providers**
  - Centralized model initialization through LangChain's `init_chat_model` and `init_embeddings`.
  - Supports providers such as `google_genai`, `groq`, and `openai`.

- **Endpoint Authentication**
  - Chat endpoints require `X-Internal-Api-Key`, validated against `AURORA_INTERNAL_API_KEY`.
  - Knowledge base administration endpoints require `X-Admin-Api-Key`, validated against `ADMIN_API_KEY`.

## Architecture & Project Structure

```text
AuroraAI/
├── app/
│   ├── main.py                         # FastAPI application and lifespan management
│   ├── agents/
│   │   └── customer_support/
│   │       ├── graph.py                # LangGraph StateGraph definition and routing
│   │       ├── nodes.py                # Agent invocation and fallback handling
│   │       ├── prompts.py              # Customer support system prompts
│   │       └── state.py                # SupportAgentState definition
│   ├── api/
│   │   └── v1/
│   │       ├── router.py               # API v1 router registration
│   │       └── endpoints/
│   │           ├── chat.py             # Customer support chat endpoint
│   │           └── knowledge.py        # Knowledge document administration endpoints
│   ├── core/
│   │   └── security.py                 # API key authentication dependencies
│   ├── db/
│   │   └── checkpointer.py             # PostgreSQL checkpointer and session TTL cleanup
│   ├── integrations/
│   │   └── aurora/
│   │       ├── client.py               # Async HTTP client and mock-mode configuration
│   │       ├── catalog_service.py      # Catalog search and system requirements
│   │       ├── order_service.py         # Customer order lookup
│   │       └── schemas.py              # Integration DTOs
│   ├── knowledge/
│   │   ├── embeddings.py               # Cached embedding model factory
│   │   ├── ingestion.py                # Markdown/PDF parsing, chunking and indexing
│   │   ├── retriever.py                # Similarity search and relevance filtering
│   │   └── vector_store.py             # Cached PGVector store
│   ├── llm/
│   │   └── llm_factory.py              # Cached chat model factory
│   ├── schemas/
│   │   └── chat.py                     # Chat request and response models
│   └── tools/
│       ├── __init__.py                 # Support tools registry
│       ├── catalog_tools.py            # Catalog and requirements tools
│       ├── knowledge_tools.py          # Store policy retrieval tool
│       └── order_tools.py              # Customer order lookup tool
├── tests/
│   ├── agents/
│   ├── integration/
│   └── unit/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Technology Stack

| Category | Technologies |
|---|---|
| Runtime | Python 3.13 |
| Web Framework | FastAPI, Uvicorn |
| Agent Orchestration | LangChain, LangGraph |
| Database | PostgreSQL, SQLAlchemy |
| Vector Store | PGVector, langchain-postgres |
| Session Persistence | LangGraph Checkpoint Postgres, Psycopg |
| Document Processing | LangChain Text Splitters, pypdf |
| HTTP Client | HTTPX |
| Validation | Pydantic |
| Environment Configuration | python-dotenv |
| LLM Providers | Google Gemini, Groq, OpenAI |
| Embedding Providers | Google Gemini, Groq, OpenAI integrations |

## Setup & Installation

### Prerequisites

- Python 3.13
- PostgreSQL
- PostgreSQL `pgvector` extension
- API credentials for your selected LLM and embedding providers

### 1. Clone the Repository

```bash
git clone https://github.com/Victor-Policarpo/AuroraAI.git
cd AuroraAI
```

### 2. Create and Activate a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

Install the pinned project dependencies:

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a local `.env` file using the provided example:

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Configure the required variables in `.env`, including:

- LLM provider, model, and temperature.
- LLM provider API keys.
- Embedding provider and model.
- Database connection URL.
- Internal API authentication keys.
- AuroraWebStore backend URL and integration settings.
- Customer support email.

Refer to `.env.example` for the complete list of supported environment variables.

Never commit your `.env` file or expose real credentials.

### 5. Configure PostgreSQL and PGVector

AuroraAI requires PostgreSQL with the `pgvector` extension enabled.

Create the target database and enable the extension:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Configure `DATABASE_URL` in your `.env` file with the connection string for your database.

Example format:

```env
DATABASE_URL=postgresql+psycopg://<username>:<password>@<host>:<port>/<database>
```

The application initializes the required LangGraph checkpoint tables and session tracking structures during startup.

## Running Locally

Start the FastAPI application using Uvicorn:

```bash
uvicorn app.main:app --reload
```

During startup, the application:

1. Initializes the configured LLM and embedding models.
2. Opens the PostgreSQL asynchronous connection pool.
3. Initializes LangGraph checkpoint tables and session tracking structures.
4. Compiles the customer support LangGraph workflow.
5. Starts the background session-cleanup worker.

Interactive API documentation is available at:

- [Swagger UI](http://127.0.0.1:8000/docs)
- [ReDoc](http://127.0.0.1:8000/redoc)

## API Endpoints

All endpoints are registered under `/api/v1`.

### 1. Customer Support Chat

**`POST /api/v1/chat`**

Requires the `X-Internal-Api-Key` authentication header.

**Request:**

```http
X-Internal-Api-Key: <AURORA_INTERNAL_API_KEY>
Content-Type: application/json
```

```json
{
  "message": "What are the minimum requirements for Cyberpunk 2077?",
  "thread_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "daniel.mitchell"
}
```

**Request fields:**

| Field | Type | Required | Description |
|---|---|---|---|
| `message` | string | Yes | Customer message (1–2000 characters). |
| `thread_id` | string or null | No | UUID identifying the conversation thread. |
| `user_id` | string or null | No | AuroraWebStore customer ID, required for authenticated order lookup. |

Invalid or omitted thread IDs generate a new UUID. Expired sessions are reset to a new thread ID.

**Response (`200 OK`):**

```json
{
  "thread_id": "550e8400-e29b-41d4-a716-446655440000",
  "reply": "..."
}
```

### 2. Upload or Update a Knowledge Base Document

**`POST /api/v1/knowledge/documents`**

Requires the `X-Admin-Api-Key` authentication header.

**Content-Type:** `multipart/form-data`

**Form fields:**

| Field | Description |
|---|---|
| `file` | Markdown (`.md`, `.markdown`) or PDF (`.pdf`) document. |
| `category` | Document category: `refund`, `activation`, `payments`, or `general`. Defaults to `general`. |

**Example:**

```bash
curl -X POST http://127.0.0.1:8000/api/v1/knowledge/documents \
  -H "X-Admin-Api-Key: your-admin-key" \
  -F "category=refund" \
  -F "file=@refund_policy.md"
```

**Response (`201 Created`):**

```json
{
  "filename": "refund_policy.md",
  "category": "refund",
  "chunks_indexed": 5,
  "status": "indexed"
}
```

Uploading a document with an existing filename updates its indexed content.

### 3. Delete a Knowledge Base Document

**`DELETE /api/v1/knowledge/documents/{filename}`**

Requires the `X-Admin-Api-Key` authentication header.

Deletes the indexed document and its associated chunks.

**Response:** `204 No Content`

## AuroraWebStore Integration

AuroraAI communicates with the AuroraWebStore backend through the asynchronous HTTP client located in `app/integrations/aurora/`.

When `AURORA_USE_MOCK=false`, requests are sent to the configured `AURORA_API_BASE_URL` and authenticated using:

```http
X-Internal-Api-Key: <AURORA_INTERNAL_API_KEY>
```

The integration currently supports:

| Endpoint | Description |
|---|---|
| `GET /internal/catalog/search` | Searches catalog products using filters such as `q`, `onlyInStock`, `platform`, and `maxPrice`. |
| `GET /internal/catalog/{product_id}/requirements` | Retrieves minimum and recommended system requirements. |
| `GET /internal/orders/{order_number}` | Retrieves an order summary for the specified customer (`userId`). |

### Mock Mode

For local development without a running AuroraWebStore backend, enable:

```env
AURORA_USE_MOCK=true
```

The built-in mock implementation provides sample products such as:

- Cyberpunk 2077
- Elden Ring
- The Witcher 3: Wild Hunt

It also provides sample orders:

- `ORD-1042`
- `ORD-1099`

Mock mode is intended for development and testing, not production use.

## Testing

The project currently includes test directory scaffolding:

- `tests/unit/`
- `tests/integration/`
- `tests/agents/`

Automated test suites have not yet been implemented.

The following command can be used to run the test suite once tests are added:

```bash
pytest
```

Python syntax can currently be checked using:

```bash
python -m compileall -q app
```

## Security Considerations

- Keep API keys, database credentials, and provider secrets in environment variables.
- Never commit `.env` or other files containing real credentials.
- Use `X-Internal-Api-Key` and `X-Admin-Api-Key` to protect internal and administrative endpoints.
- Do not expose customer credentials, payment information, or activation keys through support conversations.
- Use mock mode only for development and testing.

## License

This project is currently maintained as an independent development project.