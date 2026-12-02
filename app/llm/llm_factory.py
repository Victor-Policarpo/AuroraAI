import os
from functools import lru_cache
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

@lru_cache(maxsize=8)
def get_llm(
    provider: str | None = None,
    model: str | None = None,
    temperature: float | None = None,
) -> BaseChatModel:
    resolved_provider = (provider or os.getenv("LLM_PROVIDER") or "").strip()
    resolved_model = (model or os.getenv("LLM_MODEL") or "").strip()

    if not resolved_provider or not resolved_model:
        raise ValueError(
            "Missing LLM configuration: define LLM_PROVIDER and LLM_MODEL in the environment."
        )

    raw_temp = os.getenv("LLM_TEMPERATURE")
    resolved_temp = (
        temperature
        if temperature is not None
        else (float(raw_temp) if raw_temp else 0.2)
    )

    return init_chat_model(
        model=resolved_model,
        model_provider=resolved_provider,
        temperature=resolved_temp,
    )