"""LLM Provider 抽象协议。"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from pydantic import BaseModel


@runtime_checkable
class LLMProvider(Protocol):
    """同步 LLM 客户端协议。

    - invoke: 纯文本返回
    - invoke_json: 强制结构化（用 tool_use / json_object 模式）
    """

    name: str

    def invoke(
        self,
        *,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float | None = None,
    ) -> str: ...

    def invoke_json(
        self,
        *,
        system: str,
        user: str,
        schema: type[BaseModel],
        max_tokens: int = 1024,
        temperature: float | None = None,
    ) -> BaseModel: ...
