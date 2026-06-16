"""DOCX 解析器（基于 python-docx）。

保持与原 app.py 行为一致：失败时返回 "[docx 解析失败]"。
"""

from __future__ import annotations

import io

from cdes.parsers.base import ParseFailure


class DocxParser:
    def parse(self, filename: str, data: bytes) -> str:
        try:
            from docx import Document  # 重量级，按需 import

            doc = Document(io.BytesIO(data))
            paragraphs = [p.text for p in doc.paragraphs if p.text]
            # 也取表格里的文字
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text = cell.text.strip()
                        if text:
                            paragraphs.append(text)
            text = "\n".join(paragraphs)
            return text if text else ParseFailure("docx", "未提取到文本")
        except Exception as exc:
            return ParseFailure("docx", str(exc))


def parse_docx(_filename: str, data: bytes) -> str:
    return DocxParser().parse(_filename, data)
