"""纯文本 / 未知扩展名解析器（UTF-8 优先，错误替换）。"""

from __future__ import annotations

from cdes.parsers.base import Parser, ParseFailure


class TextParser:
    """TXT / 未知扩展名兜底。"""

    def parse(self, filename: str, data: bytes) -> str:
        if not data:
            return ""
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            return data.decode("utf-8", errors="replace")
        except Exception as exc:
            return ParseFailure("text", str(exc))


def parse_text(_filename: str, data: bytes) -> str:
    """函数式入口（兼容旧调用风格）。"""
    return TextParser().parse(_filename, data)
