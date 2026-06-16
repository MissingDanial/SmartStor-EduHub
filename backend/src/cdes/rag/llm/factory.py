"""LLM Provider 工厂。"""

from __future__ import annotations

from functools import lru_cache

from cdes.core.config import Settings, get_settings
from cdes.core.logging import get_logger
from cdes.rag.llm.provider import LLMProvider

log = get_logger("llm.factory")


@lru_cache(maxsize=1)
def get_llm_provider(_settings_id: str = "") -> LLMProvider:
    """根据 settings 选择 provider。测试可用 clear_llm_provider_cache 强制重建。"""
    settings: Settings = get_settings()
    return _build(settings)


def _build(settings: Settings) -> LLMProvider:
    p = settings.llm_provider
    log.info("llm.factory.build", provider=p)
    if p == "anthropic":
        from cdes.rag.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(
            api_key=settings.anthropic_api_key or "",
            model=settings.anthropic_model,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            temperature=settings.llm_temperature,
            base_url=settings.anthropic_base_url,
        )
    if p == "openai":
        from cdes.rag.llm.openai_provider import OpenAIProvider

        return OpenAIProvider(
            api_key=settings.openai_api_key or "",
            model=settings.openai_model,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            temperature=settings.llm_temperature,
        )
    if p == "ollama":
        from cdes.rag.llm.ollama_provider import OllamaProvider

        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            temperature=settings.llm_temperature,
        )
    if p == "mock":
        from cdes.rag.llm.mock_provider import MockProvider

        return MockProvider()
    raise ValueError(f"未知 llm_provider: {p}")


def clear_llm_provider_cache() -> None:
    """测试用：清 lru_cache 强制重建。"""
    get_llm_provider.cache_clear()
