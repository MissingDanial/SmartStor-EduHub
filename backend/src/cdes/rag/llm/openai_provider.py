"""OpenAI Provider（gpt-4o / 其他兼容模型）。"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ValidationError

from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger
from cdes.observability.metrics import llm_invocations_total, llm_latency_seconds
from cdes.rag.llm.provider import LLMProvider

log = get_logger("llm.openai")


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gpt-4o",
        timeout: int = 60,
        max_retries: int = 2,
        temperature: float = 0.3,
    ) -> None:
        if not api_key:
            raise AppError(ErrorCode.LLM_ERROR, "OPENAI_API_KEY 未设置", status_code=500)
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise AppError(
                ErrorCode.LLM_ERROR, f"openai SDK 未安装: {exc}", status_code=500
            ) from exc

        self._client = OpenAI(api_key=api_key, timeout=timeout, max_retries=max_retries)
        self._model = model
        self._temperature = temperature

    def invoke(
        self,
        *,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float | None = None,
    ) -> str:
        with llm_latency_seconds.labels(provider="openai", node="invoke").time():
            try:
                resp = self._client.chat.completions.create(
                    model=self._model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature if temperature is not None else self._temperature,
                )
            except Exception as exc:
                llm_invocations_total.labels(
                    provider="openai", model=self._model, node="invoke", outcome="error"
                ).inc()
                raise AppError(
                    ErrorCode.LLM_ERROR, f"OpenAI 调用失败: {exc}", status_code=502
                ) from exc

        text = resp.choices[0].message.content or ""
        llm_invocations_total.labels(
            provider="openai", model=self._model, node="invoke", outcome="ok"
        ).inc()
        return text

    def invoke_json(
        self,
        *,
        system: str,
        user: str,
        schema: type[BaseModel],
        max_tokens: int = 1024,
        temperature: float | None = None,
    ) -> BaseModel:
        with llm_latency_seconds.labels(provider="openai", node="invoke_json").time():
            try:
                resp = self._client.chat.completions.create(
                    model=self._model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature if temperature is not None else self._temperature,
                    response_format={"type": "json_object"},
                )
            except Exception as exc:
                llm_invocations_total.labels(
                    provider="openai", model=self._model, node="invoke_json", outcome="error"
                ).inc()
                raise AppError(
                    ErrorCode.LLM_ERROR, f"OpenAI 调用失败: {exc}", status_code=502
                ) from exc

        raw = resp.choices[0].message.content or "{}"
        try:
            payload: dict[str, Any] = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AppError(
                ErrorCode.LLM_ERROR, f"OpenAI 输出非 JSON: {exc}", status_code=502
            ) from exc

        try:
            return schema.model_validate(payload)
        except ValidationError as exc:
            raise AppError(
                ErrorCode.LLM_ERROR,
                f"OpenAI 输出 schema 校验失败: {exc}",
                status_code=502,
                details={"payload": payload},
            ) from exc

    @property
    def model(self) -> str:
        return self._model
