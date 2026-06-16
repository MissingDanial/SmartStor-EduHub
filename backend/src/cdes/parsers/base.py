"""解析器抽象。"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Parser(Protocol):
    """解析器协议：输入字节流，输出纯文本。失败时返回安全降级文本（带错误提示）。"""

    def parse(self, filename: str, data: bytes) -> str: ...


class ParseFailure(str):
    """解析失败时返回的字符串（带可读前缀，前端展示）。"""

    __slots__ = ()

    def __new__(cls, fmt: str, msg: str = "") -> "ParseFailure":
        # 永远包含"解析失败"标记，前端 / 测试可稳定检测
        body = msg if msg else "解析失败"
        return super().__new__(cls, f"[{fmt} 解析失败：{body}]")
