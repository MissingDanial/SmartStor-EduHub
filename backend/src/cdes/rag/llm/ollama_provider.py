"""Ollama 本地模型 Provider（OpenAI 兼容接口）。"""

from __future__ import annotations

from cdes.core.errors import AppError, ErrorCode
from cdes.rag.llm.openai_provider import OpenAIProvider


class OllamaProvider(OpenAIProvider):
    """复用 OpenAI SDK 调 Ollama 的 /v1 兼容端点。"""

    name = "ollama"

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "llama3",
        timeout: int = 60,
        max_retries: int = 2,
        temperature: float = 0.3,
    ) -> None:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise AppError(
                ErrorCode.LLM_ERROR, f"openai SDK 未安装: {exc}", status_code=500
            ) from exc

        # 不走 super().__init__，避免再要求 api_key
        self._client = OpenAI(api_key="ollama", base_url=f"{base_url.rstrip('/')}/v1", timeout=timeout)
        self._model = model
        self._temperature = temperature
