from functools import lru_cache

from app.core.config import get_settings
from app.integrations.llm.base import LLMClient
from app.integrations.llm.claude_client import ClaudeLLMClient


@lru_cache
def _build_client() -> LLMClient:
    settings = get_settings()
    return ClaudeLLMClient(
        api_key=settings.anthropic_api_key,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
        max_tokens=settings.llm_max_tokens,
    )


def get_llm_client() -> LLMClient:
    """FastAPI dependency. Tests override it with a fake client."""
    return _build_client()


__all__ = ["LLMClient", "ClaudeLLMClient", "get_llm_client"]
