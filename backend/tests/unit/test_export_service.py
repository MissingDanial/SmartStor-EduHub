"""ExportService 单测。"""

from __future__ import annotations

import io

import pytest

from cdes.services.export_service import ExportService


HTML = """<div class="space-y-4">
<div class="border-l-4 border-indigo-400 pl-4">
<h4 class="font-bold">📖 课程导入 (15min)</h4>
<p>设计理由：bridge-in 引入</p>
</div>
<div class="border-l-4 border-indigo-400 pl-4">
<h4 class="font-bold">🧠 新知讲授 (45min)</h4>
<p>设计理由：参与式</p>
</div>
<div><span>✅ 测试</span></div>
</div>"""


def test_export_docx():
    pytest.importorskip("docx")
    svc = ExportService()
    blob, filename, mimetype = svc.export(html=HTML, fmt="docx")
    assert filename.startswith("教案-")
    assert filename.endswith(".docx")
    assert "officedocument" in mimetype
    assert len(blob) > 100
    # 验证可被 python-docx 重新打开
    from docx import Document

    doc = Document(io.BytesIO(blob))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "课程导入" in text
    assert "bridge-in" in text


def test_export_txt_fallback():
    svc = ExportService()
    blob, filename, mimetype = svc.export(html=HTML, fmt="txt")
    assert filename.endswith(".txt")
    assert "text/plain" in mimetype
    txt = blob.decode("utf-8")
    assert "课程导入" in txt
    assert "<div" not in txt  # HTML 标签已剥离


def test_export_unsupported_format():
    svc = ExportService()
    from cdes.core.errors import AppError

    with pytest.raises(AppError):
        svc.export(html=HTML, fmt="pdf")  # type: ignore[arg-type]
