"""Anthropic Claude Provider。"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ValidationError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger
from cdes.observability.metrics import llm_invocations_total, llm_latency_seconds
from cdes.rag.llm.provider import LLMProvider

log = get_logger("llm.anthropic")


class AnthropicProvider(LLMProvider):
    """使用 anthropic SDK 同步调用 Claude。

    - invoke: messages.create
    - invoke_json: 用 tool_use 强制 schema
    """

    name = "anthropic"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "claude-sonnet-4-6",
        timeout: int = 60,
        max_retries: int = 2,
        temperature: float = 0.3,
        base_url: str | None = None,
    ) -> None:
        if not api_key:
            raise AppError(
                ErrorCode.LLM_ERROR,
                "ANTHROPIC_API_KEY 未设置",
                status_code=500,
            )
        try:
            from anthropic import Anthropic
        except ImportError as exc:  # pragma: no cover
            raise AppError(
                ErrorCode.LLM_ERROR,
                f"anthropic SDK 未安装: {exc}",
                status_code=500,
            ) from exc

        client_kwargs: dict[str, Any] = {"api_key": api_key, "timeout": timeout}
        if base_url:
            # 兼容 MiniMax、Claude Code 代理网关等 Anthropic-protocol 端点
            client_kwargs["base_url"] = base_url
        self._client = Anthropic(**client_kwargs)
        self._model = model
        self._max_retries = max_retries
        self._temperature = temperature
        self._base_url = base_url  # 用于日志观测

    @retry(
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=1, max=10),
        reraise=True,
    )
    def invoke(
        self,
        *,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float | None = None,
    ) -> str:
        with llm_latency_seconds.labels(provider="anthropic", node="invoke").time():
            try:
                resp = self._client.messages.create(
                    model=self._model,
                    system=system,
                    messages=[{"role": "user", "content": user}],
                    max_tokens=max_tokens,
                    temperature=temperature if temperature is not None else self._temperature,
                )
            except Exception as exc:
                llm_invocations_total.labels(
                    provider="anthropic", model=self._model, node="invoke", outcome="error"
                ).inc()
                log.error("llm.invoke_error", error=str(exc), model=self._model)
                raise AppError(
                    ErrorCode.LLM_ERROR, f"Anthropic 调用失败: {exc}", status_code=502
                ) from exc

        # 提取 text
        text_parts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
        text = "".join(text_parts)
        llm_invocations_total.labels(
            provider="anthropic", model=self._model, node="invoke", outcome="ok"
        ).inc()
        return text

    def invoke_json(
        self,
        *,
        system: str,
        user: str,
        schema: type[BaseModel],
        max_tokens: int = 4096,
        temperature: float | None = None,
    ) -> BaseModel:
        """用 tool_use 强制 JSON 输出。

        兼容路径：部分 Anthropic-protocol 兼容端点（如 MiniMax 国内代理）不支持 tool_use，
        会返回普通 text 而不返回 tool_use 块。这种情况下从 text 里反序列化 JSON。

        此外，MiniMax 在达到 max_tokens 截断时会把整个 content 字段置 None / JSON 截断不闭合，
        此时自动 max_tokens × 1.5 重试一次。
        """
        # 重试一次更长的 max_tokens（截断场景）
        attempts = [
            (max_tokens, system, user),
            (int(max_tokens * 1.5), system, user + "\n\n[系统提示：上一次输出被截断，请保持简洁，HTML 控制在 4000 字符内]"),
        ]
        last_err: Exception | None = None
        repair_attempted = False
        for attempt_idx, (mt, sys_p, usr_p) in enumerate(attempts):
            try:
                return self._invoke_json_once(
                    schema=schema, system=sys_p, user=usr_p,
                    max_tokens=mt, temperature=temperature,
                )
            except AppError as exc:
                last_err = exc
                if not repair_attempted and self._is_repairable_json_error(exc):
                    repair_attempted = True
                    try:
                        return self._repair_json_output(
                            schema=schema,
                            original_system=system,
                            original_user=user,
                            raw_text=str(exc.details.get("raw_text") or ""),
                            invalid_payload=exc.details.get("payload"),
                            error_message=exc.message,
                            max_tokens=max(mt, max_tokens),
                            temperature=temperature,
                        )
                    except AppError as repair_exc:
                        last_err = repair_exc
                        log.warning(
                            "llm.invoke_json.repair_failed",
                            attempt=attempt_idx + 1,
                            error=repair_exc.message[:200],
                        )
                # 只对 max_tokens 截断相关的错误重试
                msg = str(exc)
                is_truncation = (
                    "截断" in msg or "无合法 JSON" in msg or "content 为空" in msg
                )
                if not is_truncation or attempt_idx >= len(attempts) - 1:
                    if last_err is not None:
                        raise last_err from None
                    raise
                log.warning(
                    "llm.invoke_json.retry_truncation",
                    attempt=attempt_idx + 1,
                    new_max_tokens=mt * 1.5,
                    error=msg[:200],
                )
        # 不会到这里
        raise last_err if last_err else RuntimeError("unreachable")

    def _invoke_json_once(
        self,
        *,
        schema: type[BaseModel],
        system: str,
        user: str,
        max_tokens: int,
        temperature: float | None,
    ) -> BaseModel:
        with llm_latency_seconds.labels(provider="anthropic", node="invoke_json").time():
            try:
                resp = self._client.messages.create(
                    model=self._model,
                    system=system,
                    messages=[{"role": "user", "content": user}],
                    max_tokens=max_tokens,
                    temperature=temperature if temperature is not None else self._temperature,
                    tools=[
                        {
                            "name": "structured_output",
                            "description": "Return JSON matching the schema.",
                            "input_schema": schema.model_json_schema(),
                        }
                    ],
                    tool_choice={"type": "tool", "name": "structured_output"},
                )
            except Exception as exc:
                llm_invocations_total.labels(
                    provider="anthropic", model=self._model, node="invoke_json", outcome="error"
                ).inc()
                log.error("llm.invoke_json_error", error=str(exc), model=self._model)
                raise AppError(
                    ErrorCode.LLM_ERROR, f"Anthropic 调用失败: {exc}", status_code=502
                ) from exc

        # ── 防御 1：content 为 None（MiniMax 在 max_tokens 截断时把 content 整个丢空）
        if not resp.content:
            llm_invocations_total.labels(
                provider="anthropic", model=self._model, node="invoke_json", outcome="error"
            ).inc()
            stop_reason = getattr(resp, "stop_reason", "unknown")
            raise AppError(
                ErrorCode.LLM_ERROR,
                f"Anthropic 响应 content 为空（stop_reason={stop_reason}）。"
                f"模型可能达到 max_tokens={max_tokens} 截断，请加大 max_tokens 或缩短 prompt。",
                status_code=502,
                details={"stop_reason": stop_reason, "max_tokens": max_tokens},
            )

        # 路径 1：优先尝试 tool_use（官方协议）
        try:
            tool_block = next(b for b in resp.content if getattr(b, "type", None) == "tool_use")
            payload = dict(tool_block.input)  # type: ignore[attr-defined]
            return self._validate_payload(payload, schema)
        except StopIteration:
            # 路径 2：端点不支持 tool_use，从 text 里反序列化
            text_parts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
            text = "".join(text_parts).strip()
            if not text:
                llm_invocations_total.labels(
                    provider="anthropic", model=self._model, node="invoke_json", outcome="error"
                ).inc()
                raise AppError(
                    ErrorCode.LLM_ERROR,
                    "Anthropic 响应既无 tool_use 也无 text",
                    status_code=502,
                ) from None
            payload = self._extract_json(text)
            if payload is None:
                llm_invocations_total.labels(
                    provider="anthropic", model=self._model, node="invoke_json", outcome="error"
                ).inc()
                raise AppError(
                    ErrorCode.LLM_ERROR,
                    f"Anthropic 响应 text 中无合法 JSON: {text[:200]}",
                    status_code=502,
                    details={"raw_text": text[:8000]},
                ) from None
            return self._validate_payload(payload, schema)

    @staticmethod
    def _is_repairable_json_error(exc: AppError) -> bool:
        msg = exc.message
        return (
            "无合法 JSON" in msg
            or "schema 校验失败" in msg
            or bool(exc.details.get("raw_text"))
            or bool(exc.details.get("payload"))
        )

    def _repair_json_output(
        self,
        *,
        schema: type[BaseModel],
        original_system: str,
        original_user: str,
        raw_text: str,
        invalid_payload: Any,
        error_message: str,
        max_tokens: int,
        temperature: float | None,
    ) -> BaseModel:
        repair_payload = {
            "schema": schema.model_json_schema(),
            "original_system": original_system[-2000:],
            "original_user": original_user[-4000:],
            "invalid_payload": invalid_payload,
            "raw_text": raw_text[-8000:],
            "error": error_message,
        }
        repair_system = (
            "你是 JSON 修复器。请把用户提供的模型输出修复为严格符合 schema 的 JSON。"
            "只输出 JSON，不要 Markdown、代码块或解释。"
        )
        repair_user = (
            "下面是 schema、原始请求、错误输出和校验错误。"
            "请保留原始语义，补齐缺失字段，删除不在 schema 中的解释性文本，"
            "并返回严格 JSON：\n"
            f"{json.dumps(repair_payload, ensure_ascii=False)}"
        )
        log.info("llm.invoke_json.repair_attempt", schema=schema.__name__)
        return self._invoke_json_once(
            schema=schema,
            system=repair_system,
            user=repair_user,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any] | None:
        """从模型回复里提取 JSON 对象：先试整体 parse，再试代码块，再试花括号切片。"""
        import re

        text = text.strip()

        # 1) 去除 markdown 代码块
        fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if fence:
            try:
                obj = json.loads(fence.group(1))
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                pass

        # 2) 整体 parse
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass

        # 3) 找第一个 { 到最后一个 } 切片
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                obj = json.loads(text[start : end + 1])
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                pass

        return None

    @staticmethod
    def _validate_payload(
        payload: dict[str, Any], schema: type[BaseModel]
    ) -> BaseModel:
        try:
            return schema.model_validate(payload)
        except ValidationError as exc:
            raise AppError(
                ErrorCode.LLM_ERROR,
                f"Anthropic 输出 schema 校验失败: {exc}",
                status_code=502,
                details={"payload": payload},
            ) from exc

    @property
    def model(self) -> str:
        return self._model
