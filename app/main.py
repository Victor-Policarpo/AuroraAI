import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool
from app.agents.customer_support.graph import build_customer_support_graph
from app.api.v1.router import api_router
from app.db.checkpointer import (
    get_postgres_conninfo,
    init_session_storage,
    session_cleanup_worker,
)
from app.knowledge.embeddings import get_embeddings
from app.llm.llm_factory import get_llm


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    get_llm()
    get_embeddings()

    pool: AsyncConnectionPool[AsyncConnection[DictRow]] = AsyncConnectionPool(
        conninfo=get_postgres_conninfo(),
        max_size=10,
        open=False,
        connection_class=AsyncConnection,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
        },
    )
    await pool.open()

    checkpointer = await init_session_storage(pool)
    app.state.db_pool = pool
    app.state.support_agent = build_customer_support_graph(checkpointer=checkpointer)

    cleanup_task = asyncio.create_task(session_cleanup_worker(pool))
    try:
        yield
    finally:
        cleanup_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task
        await pool.close()


app = FastAPI(title="AuroraAI Support Service", version="1.0.0", lifespan=lifespan)
app.include_router(api_router)