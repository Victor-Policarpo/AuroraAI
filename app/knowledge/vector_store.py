import os
from functools import lru_cache
from langchain_postgres import PGVector
from app.knowledge.embeddings import get_embeddings

COLLECTION_NAME = "aurora_store_policies"


@lru_cache(maxsize=1)
def get_vector_store() -> PGVector:
    db_url = (os.getenv("DATABASE_URL") or "").strip()
    if not db_url:
        raise ValueError("DATABASE_URL environment variable is not set. Please configure it to connect to the PostgreSQL database.")

    return PGVector(
        embeddings=get_embeddings(),
        collection_name=COLLECTION_NAME,
        connection=db_url,
        use_jsonb=True,
    )