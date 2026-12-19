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


class _LazyClient:
    """Builds the real client on first use, so endpoints that never call the model (dashboard, path, progress)
    keep working when the API key is missing. A missing key then fails only where the model is really needed."""

    def __getattr__(self, name: str):
        return getattr(_build_client(), name)


def get_llm_client() -> LLMClient:
    """FastAPI dependency. Tests override it with a fake client."""
    return _LazyClient()  # type: ignore[return-value]


__all__ = ["LLMClient", "ClaudeLLMClient", "get_llm_client"]
