"""解析器单测。"""

from __future__ import annotations

import io

import pytest

from cdes.parsers.docx_parser import DocxParser
from cdes.parsers.pdf_parser import PdfParser
from cdes.parsers.registry import choose_parser
from cdes.parsers.text_parser import TextParser


def test_text_parser_basic():
    p = TextParser()
    assert p.parse("a.txt", "你好，世界".encode("utf-8")) == "你好，世界"


def test_text_parser_replaces_bad_bytes():
    p = TextParser()
    # 0xFF 不是有效 UTF-8 起始字节
    out = p.parse("a.bin", b"abc\xff\xfedef")
    assert "abc" in out and "def" in out


def test_text_parser_empty():
    p = TextParser()
    assert p.parse("a.txt", b"") == ""


def test_docx_parser_handles_bad_zip():
    p = DocxParser()
    out = p.parse("a.docx", b"not-a-real-docx")
    assert "docx" in out and "解析失败" in out


def test_pdf_parser_handles_bad_bytes():
    p = PdfParser()
    out = p.parse("a.pdf", b"not-a-real-pdf")
    assert "pdf" in out and "解析失败" in out


def test_choose_parser_by_extension():
    assert isinstance(choose_parser("x.txt"), TextParser)
    assert isinstance(choose_parser("x.md"), TextParser)
    assert isinstance(choose_parser("x.docx"), DocxParser)
    assert isinstance(choose_parser("x.pdf"), PdfParser)


def test_choose_parser_unknown_falls_back_to_text():
    p = choose_parser("x.xyz")
    assert isinstance(p, TextParser)


def test_choose_parser_empty_filename():
    p = choose_parser("")
    assert isinstance(p, TextParser)


def test_real_docx_parse(tmp_path):
    """真实 docx 解析（python-docx 能写一个）。"""
    python_docx = pytest.importorskip("docx")
    doc = python_docx.Document()
    doc.add_heading("课程大纲", level=1)
    doc.add_paragraph("第一讲：导论。")
    doc.add_paragraph("第二讲：方法论。")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    p = DocxParser()
    text = p.parse("a.docx", buf.getvalue())
    assert "课程大纲" in text
    assert "导论" in text
    assert "方法论" in text


def test_real_pdf_parse(tmp_path):
    """真实 PDF 解析（pypdf 能写一个）。"""
    pypdf = pytest.importorskip("pypdf")
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    # pypdf 不容易加文本；只验证能解析空页
    buf = io.BytesIO()
    writer.write(buf)
    buf.seek(0)
    p = PdfParser()
    text = p.parse("a.pdf", buf.getvalue())
    # 空 PDF 不报错即可
    assert isinstance(text, str)
