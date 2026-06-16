"""解析器注册表：根据扩展名选 Parser。"""

from __future__ import annotations

from cdes.parsers.base import Parser
from cdes.parsers.docx_parser import DocxParser
from cdes.parsers.pdf_parser import PdfParser
from cdes.parsers.text_parser import TextParser

_REGISTRY: dict[str, Parser] = {
    ".txt": TextParser(),
    ".md": TextParser(),
    ".log": TextParser(),
    ".docx": DocxParser(),
    ".pdf": PdfParser(),
}


def choose_parser(filename: str) -> Parser:
    """按文件名后缀挑 parser；未知扩展名回退到 TextParser。"""
    if not filename:
        return TextParser()
    lower = filename.lower()
    for ext, parser in _REGISTRY.items():
        if lower.endswith(ext):
            return parser
    return TextParser()


def register_parser(extension: str, parser: Parser) -> None:
    """注册自定义 parser（扩展点）。"""
    _REGISTRY[extension.lower()] = parser
