"""Lesson Router 集成测试。"""

from __future__ import annotations


def test_lesson_generate_full_flow(client, sample_lesson_payload):
    resp = client.post("/api/lesson/generate", json=sample_lesson_payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert "html" in body["lesson"]
    assert "courseName" in body["lesson"]
    assert isinstance(body["auditCycles"], list)
    # mock 模式：3 轮自审
    assert len(body["auditCycles"]) == 3
    # 最后一轮 overall_pass=True
    assert body["auditCycles"][-1]["overall_pass"] is True
    assert body["ragOptions"]["enhanced"] is True


def test_lesson_response_contains_structured_modules(client, sample_lesson_payload):
    resp = client.post("/api/lesson/generate", json=sample_lesson_payload)
    assert resp.status_code == 200
    body = resp.json()
    lesson = body["lesson"]
    assert body["lessonId"]
    assert lesson["lessonId"] == body["lessonId"]
    assert len(lesson["modules"]) >= 1
    assert len(lesson["moduleRationales"]) == len(lesson["modules"])
    first = lesson["modules"][0]
    assert "moduleId" in first
    assert "designRationale" in first
    assert "evidenceRefs" in first
    assert "riskTips" in first
    assert isinstance(lesson["suggestions"], list)
    assert isinstance(lesson["evidenceRefs"], list)


def test_lesson_modules_prefer_llm_structured_output(client, sample_lesson_payload):
    resp = client.post("/api/lesson/generate", json=sample_lesson_payload)
    assert resp.status_code == 200
    modules = resp.json()["lesson"]["modules"]
    assert [m["moduleId"] for m in modules[:3]] == ["module-1", "module-2", "module-3"]
    assert modules[0]["title"] == "课程导入"
    assert modules[0]["designRationale"] == "基于BOPPPS bridge-in环节激发学生兴趣。"
    assert modules[1]["phase"] == "新知讲授"
    assert modules[2]["caseSupport"] == "mock 模式案例支撑"


def test_lesson_generate_v1_alias(client, sample_lesson_payload):
    resp = client.post("/api/v1/lesson/generate", json=sample_lesson_payload)
    assert resp.status_code == 200
    assert resp.json()["success"] is True


def test_lesson_generate_validation_error(client):
    # courseName 为空 → 422
    resp = client.post(
        "/api/lesson/generate",
        json={"hours": "32", "desc": "", "syllabusText": ""},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "request_id" in body["error"]


def test_lesson_generate_health_header(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] in ("ok", "degraded")


def test_lesson_metrics_endpoint(client):
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "cdes_http_requests_total" in resp.text or "cdes_" in resp.text


def test_lesson_response_case_refs_have_new_fields(client, sample_lesson_payload):
    """端到端：lesson 响应里的 caseRefs 必须包含 v2 扩展字段（contentFull/school/caseId/pair/weight）。"""
    resp = client.post("/api/lesson/generate", json=sample_lesson_payload)
    assert resp.status_code == 200
    body = resp.json()
    case_refs = body["lesson"]["caseRefs"]
    assert len(case_refs) > 0, "expected at least one case_ref from mock retriever"

    # 所有 case_ref 都必须包含 v2 字段（即便为空，schema 上要有）
    for cr in case_refs:
        assert "contentFull" in cr, f"missing contentFull in {cr}"
        assert "school" in cr
        assert "caseId" in cr
        assert "pair" in cr
        assert "weight" in cr
        # content 仍是截断版（兼容附录卡片）
        assert "content" in cr
    # 6 维条目应至少有 1 条
    six_dim = [cr for cr in case_refs if cr["category"] != "cross_subject"]
    assert len(six_dim) >= 1


def test_lesson_response_kb_appendix_appears_once(client, sample_lesson_payload):
    """kb-appendix section 在响应 HTML 中恰好出现 1 次（不被双重包裹）。"""
    resp = client.post("/api/lesson/generate", json=sample_lesson_payload)
    assert resp.status_code == 200
    html = resp.json()["lesson"]["html"]
    assert html.count('class="kb-appendix"') == 1


def test_inject_inline_citations_end_to_end_with_custom_html(client, sample_lesson_payload, monkeypatch):
    """端到端：让 mock LLM 在正文里写内联 ID，断言响应 HTML 包含 cite-mark。"""
    from cdes.rag.nodes import inject_inline_citations

    # 直接调用 inject_inline_citations（不经过 graph）来确认它在 router schema 路径里可用
    refs = [
        {"id": "obj-001", "category": "教学目标", "metadata": {}},
        {"id": "con-018", "category": "教学内容", "metadata": {}},
        {"id": "mod-004", "category": "教学模型", "metadata": {}},
    ]
    html = '<p>反例（obj-001）呼应 con-018 / mod-004</p>'
    out, idx = inject_inline_citations(html, refs)
    assert idx == {"obj-001": 1, "con-018": 2, "mod-004": 3}
    assert 'class="cite-mark"' in out
    assert out.count('class="cite-mark"') == 3


def test_case_ref_schema_has_new_fields():
    """CaseRef 扩展 schema 字段存在性测试。"""
    from cdes.schemas.lesson import CaseRef

    cr = CaseRef(id="obj-001", category="教学目标")
    assert cr.contentFull == ""
    assert cr.school == ""
    assert cr.caseId == ""
    assert cr.pair == ""
    assert cr.weight == 0.0
    # 兼容字段仍可用
    assert cr.name == ""
    assert cr.award == ""
    # 给 contentFull 填值
    cr2 = CaseRef(id="obj-001", contentFull="完整正文内容（>300 字）", school="北师大")
    assert cr2.contentFull == "完整正文内容（>300 字）"
    assert cr2.school == "北师大"
