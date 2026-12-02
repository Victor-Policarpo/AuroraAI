import os
from functools import lru_cache
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings


@lru_cache(maxsize=2)
def get_embeddings() -> Embeddings:
    provider = (os.getenv("EMBEDDING_PROVIDER") or "").strip()
    model = (os.getenv("EMBEDDING_MODEL") or "").strip()

    if not provider or not model:
        raise ValueError(
            "Embeddings configuration missing: define EMBEDDING_PROVIDER and EMBEDDING_MODEL in the .env file."
        )

    return init_embeddings(model=model, provider=provider)