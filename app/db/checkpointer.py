import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from psycopg import AsyncConnection
from psycopg.rows import DictRow
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from typing import LiteralString

logger = logging.getLogger(__name__)

INACTIVITY_TTL = timedelta(hours=4)
ABSOLUTE_TTL = timedelta(hours=12)
CLEANUP_INTERVAL_SECONDS = 15 * 60

PostgresPool = AsyncConnectionPool[AsyncConnection[DictRow]]

CREATE_SESSIONS_STATEMENTS: list[LiteralString] = [
    """
    CREATE TABLE IF NOT EXISTS chat_sessions (
        thread_id TEXT PRIMARY KEY,
        user_id TEXT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        last_activity_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_chat_sessions_activity ON chat_sessions (last_activity_at)",
    "CREATE INDEX IF NOT EXISTS idx_chat_sessions_created ON chat_sessions (created_at)",
]


def get_postgres_conninfo() -> str:
    db_url = (os.getenv("DATABASE_URL"))
    if not db_url:
        raise ValueError("DATABASE_URL is not defined in the environment.")
    return db_url.replace("postgresql+psycopg://", "postgresql://")


async def init_session_storage(pool: PostgresPool) -> AsyncPostgresSaver:
    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()
    async with pool.connection() as conn:
        for statement in CREATE_SESSIONS_STATEMENTS:
            await conn.execute(statement)
    return checkpointer


async def resolve_active_thread(
    pool: PostgresPool,
    thread_id: str,
    user_id: str | None,
) -> tuple[str, bool]:
    now = datetime.now(timezone.utc)
    inactivity_cutoff = now - INACTIVITY_TTL
    absolute_cutoff = now - ABSOLUTE_TTL

    async with pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT created_at, last_activity_at
                FROM chat_sessions
                WHERE thread_id = %s
                """,
                (thread_id,),
            )
            row = await cur.fetchone()

            if row:
                created_at = row["created_at"]
                last_activity_at = row["last_activity_at"]
                if created_at < absolute_cutoff or last_activity_at < inactivity_cutoff:
                    await delete_thread_data(pool, thread_id)
                    return thread_id, True

                await cur.execute(
                    """
                    UPDATE chat_sessions
                    SET last_activity_at = %s,
                        user_id = COALESCE(%s, user_id)
                    WHERE thread_id = %s
                    """,
                    (now, user_id, thread_id),
                )
                return thread_id, False

            await cur.execute(
                """
                INSERT INTO chat_sessions (thread_id, user_id, created_at, last_activity_at)
                VALUES (%s, %s, %s, %s)
                """,
                (thread_id, user_id, now, now),
            )
            return thread_id, False


async def delete_thread_data(pool: PostgresPool, thread_id: str) -> None:
    async with pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM checkpoint_writes WHERE thread_id = %s", (thread_id,))
            await cur.execute("DELETE FROM checkpoint_blobs WHERE thread_id = %s", (thread_id,))
            await cur.execute("DELETE FROM checkpoints WHERE thread_id = %s", (thread_id,))
            await cur.execute("DELETE FROM chat_sessions WHERE thread_id = %s", (thread_id,))


async def cleanup_expired_sessions(pool: PostgresPool) -> int:
    now = datetime.now(timezone.utc)
    inactivity_cutoff = now - INACTIVITY_TTL
    absolute_cutoff = now - ABSOLUTE_TTL

    async with pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT thread_id
                FROM chat_sessions
                WHERE last_activity_at < %s OR created_at < %s
                """,
                (inactivity_cutoff, absolute_cutoff),
            )
            expired_rows = await cur.fetchall()
            expired_ids = [r["thread_id"] for r in expired_rows]

            if not expired_ids:
                return 0

            await cur.execute("DELETE FROM checkpoint_writes WHERE thread_id = ANY(%s)", (expired_ids,))
            await cur.execute("DELETE FROM checkpoint_blobs WHERE thread_id = ANY(%s)", (expired_ids,))
            await cur.execute("DELETE FROM checkpoints WHERE thread_id = ANY(%s)", (expired_ids,))
            await cur.execute("DELETE FROM chat_sessions WHERE thread_id = ANY(%s)", (expired_ids,))
            return len(expired_ids)


async def session_cleanup_worker(pool: PostgresPool) -> None:
    while True:
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
        try:
            removed = await cleanup_expired_sessions(pool)
            if removed > 0:
                logger.info("Automatic cleanup: %s expired sessions removed.", removed)
        except Exception as exc:
            logger.exception("Error in automatic session cleanup: %s", exc)