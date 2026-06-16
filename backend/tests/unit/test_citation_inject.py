"""Unit tests for inject_inline_citations()."""

from __future__ import annotations

import pytest

from cdes.rag.nodes import inject_inline_citations


CASE_REFS = [
    {"id": "org-011", "category": "教学组织"},
    {"id": "con-017", "category": "教学内容"},
    {"id": "con-018", "category": "教学内容"},
    {"id": "mod-004", "category": "教学模型"},
    {"id": "obj-001", "category": "教学目标"},
    {"id": "obj-custom-001", "category": "教学目标"},
    # 跨学科条目：应被跳过
    {"id": "mat-001", "category": "cross_subject"},
    {"id": "mat-002", "category": "cross_subject"},
]


# ── 1. 自然中文括号 ─────────────────────────────────
def test_natural_parens_get_superscript():
    html = "<p>反例（org-011）导致 502。</p>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert 'class="cite-mark"' in out
    assert 'data-cite-id="org-011"' in out
    assert 'data-cite-idx="1"' in out
    # 原文保留：org-011 仍在文本中
    assert "org-011" in out
    # 全角括号保留
    assert "（" in out and "）" in out
    # 上标在 org-011 之后
    pos_id = out.index("org-011")
    pos_sup = out.index('data-cite-id="org-011"')
    assert pos_sup > pos_id
    assert idx == {"org-011": 1}


# ── 2. 斜杠形式（两个 ID 紧邻）─────────────────────
def test_slash_form_two_marks():
    html = "<p>参见 con-017 / org-011</p>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    # 首次出现顺序：con-017 → 1, org-011 → 2
    assert idx == {"con-017": 1, "org-011": 2}
    assert 'data-cite-id="con-017"' in out
    assert 'data-cite-id="org-011"' in out
    assert 'data-cite-idx="1"' in out
    assert 'data-cite-idx="2"' in out


# ── 3. 未知 ID 不动 ───────────────────────────────
def test_unknown_id_left_intact():
    html = "<p>未引用条目 xyz-999（unrelated-001）</p>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert "xyz-999" in out
    assert "unrelated-001" in out
    assert "cite-mark" not in out
    assert idx == {}


# ── 4. mat- 跨学科 ID 跳过（即便在 case_refs 里） ───
def test_mat_id_skipped():
    html = "<p>跨学科条目 mat-001 / mat-002 可参考。</p>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert "cite-mark" not in out
    assert "mat-001" in out
    assert "mat-002" in out
    assert idx == {}


# ── 5. <pre> 块内的 ID 不动 ───────────────────────
def test_id_in_pre_block_skipped():
    html = "<pre><code>const id = 'org-011';</code></pre>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert "cite-mark" not in out
    assert "org-011" in out


# ── 6. 内联 <code> 内的 ID 不动 ───────────────────
def test_id_in_code_block_skipped():
    html = "<p>参考 <code>org-011</code> 实现。</p>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert "cite-mark" not in out
    assert "org-011" in out


# ── 7. kb-appendix section 内的 ID 不动 ────────────
def test_id_inside_kb_appendix_skipped():
    html = '<section class="kb-appendix">…引用 org-011…</section>'
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert "cite-mark" not in out
    assert "org-011" in out


# ── 8. 属性值内的 ID 不动；正文 ID 正常加标 ────────
def test_id_in_attribute_value_skipped():
    html = '<div data-from="obj-001">正文 obj-001 引用。</div>'
    out, idx = inject_inline_citations(html, CASE_REFS)
    # 属性保留
    assert 'data-from="obj-001"' in out
    # 正文里的 obj-001 加上标
    assert 'data-cite-id="obj-001"' in out
    # 上标出现在属性之后
    attr_pos = out.index('data-from="obj-001"')
    sup_pos = out.index('data-cite-id="obj-001"')
    assert sup_pos > attr_pos


# ── 9. 同一 ID 出现多次 → 同一编号 ────────────────
def test_stable_numbering_same_id_twice():
    html = "<p>首次提到 org-011…再次 org-011。</p>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert idx == {"org-011": 1}
    assert out.count('data-cite-idx="1"') == 2
    assert out.count('data-cite-id="org-011"') == 2


# ── 10. 空 allowlist → 原样返回 ──────────────────
def test_empty_allowlist_returns_unchanged():
    out, idx = inject_inline_citations("<p>无引用</p>", [])
    assert out == "<p>无引用</p>"
    assert idx == {}


# ── 11. obj-custom-001（3 段 + word）也能匹配 ─────
def test_three_segment_id_matches():
    html = "<p>目标 obj-custom-001 设定。</p>"
    out, idx = inject_inline_citations(html, CASE_REFS)
    assert idx == {"obj-custom-001": 1}
    assert 'data-cite-id="obj-custom-001"' in out


# ── 12. 多种边界情况并存 ───────────────────────
def test_mixed_inline_block_and_attribute():
    """<pre> / <code> / 属性值 / 正文都同时存在时，正文里的 ID 正常加标。"""
    html = (
        '<div data-ref="con-018">'
        '<p>正文 con-018 出现。</p>'
        '<pre>const x = "con-018";</pre>'
        '<p><code>con-018</code> 是代码。</p>'
        '<section class="kb-appendix">…con-018…</section>'
        '</div>'
    )
    out, idx = inject_inline_citations(html, CASE_REFS)
    # 唯一被加标的是正文中的 con-018
    assert out.count("cite-mark") == 1
    assert 'data-cite-id="con-018"' in out
    assert idx == {"con-018": 1}
    # 其余位置都保留原文本
    assert 'data-ref="con-018"' in out
    assert "const x = \"con-018\"" in out
    assert "<code>con-018</code>" in out
    assert "kb-appendix" in out
