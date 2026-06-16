"""PDF 解析器（基于 pypdf）。"""

from __future__ import annotations

import io

from cdes.parsers.base import ParseFailure


class PdfParser:
    def parse(self, filename: str, data: bytes) -> str:
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            parts: list[str] = []
            for page in reader.pages:
                try:
                    txt = page.extract_text() or ""
                except Exception:
                    txt = ""
                if txt:
                    parts.append(txt)
            text = "\n".join(parts)
            return text if text else ParseFailure("pdf", "未提取到文本")
        except Exception as exc:
            return ParseFailure("pdf", str(exc))


def parse_pdf(_filename: str, data: bytes) -> str:
    return PdfParser().parse(_filename, data)
