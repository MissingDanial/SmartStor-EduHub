"""ExportService：教案导出为 docx（含 txt 回退）。"""

from __future__ import annotations

import datetime
import io
import re
from typing import Literal

from cdes.core.errors import AppError, ErrorCode


class ExportService:
    def export(
        self, *, html: str, fmt: Literal["docx", "txt"] = "docx"
    ) -> tuple[bytes, str, str]:
        """返回 (binary, filename, mimetype)。"""
        if fmt == "docx":
            return self._export_docx(html)
        if fmt == "txt":
            return self._export_txt(html)
        raise AppError(ErrorCode.VALIDATION_ERROR, f"不支持的导出格式: {fmt}", status_code=400)

    @staticmethod
    def _strip_html(html: str) -> str:
        text = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
        text = re.sub(r"</p>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _export_docx(self, html: str) -> tuple[bytes, str, str]:
        try:
            from docx import Document
            from docx.shared import Pt
        except ImportError:
            # 缺 docx 库则回退到 txt
            return self._export_txt(html)

        doc = Document()
        doc.add_heading("CDES-Agent 教案导出", 0)
        text = self._strip_html(html)
        for line in text.split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith("✅") or line.startswith("🏆"):
                doc.add_paragraph(line, style="Intense Quote")
            elif line.startswith("📖") or line.startswith("🧠") or line.startswith("💡"):
                doc.add_heading(line, level=2)
            else:
                p = doc.add_paragraph(line)
                for run in p.runs:
                    run.font.size = Pt(10.5)
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        filename = f"教案-{datetime.date.today()}.docx"
        mimetype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        return buf.getvalue(), filename, mimetype

    def _export_txt(self, html: str) -> tuple[bytes, str, str]:
        text = self._strip_html(html)
        buf = io.BytesIO(text.encode("utf-8"))
        filename = f"教案-{datetime.date.today()}.txt"
        mimetype = "text/plain; charset=utf-8"
        return buf.getvalue(), filename, mimetype
