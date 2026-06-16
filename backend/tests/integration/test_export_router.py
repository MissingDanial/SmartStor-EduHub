"""Export Router 集成测试。"""

from __future__ import annotations

import io


def test_export_lesson_returns_docx(client):
    pytest = __import__("pytest")
    pytest.importorskip("docx")
    resp = client.post(
        "/api/export/lesson",
        json={"html": "<div><h4>📖 课程导入</h4><p>bridge-in</p></div>"},
    )
    assert resp.status_code == 200
    assert "officedocument" in resp.headers.get("content-type", "")
    cd = resp.headers.get("content-disposition", "")
    assert "attachment" in cd
    assert ".docx" in cd
    assert len(resp.content) > 100


def test_export_lesson_validation(client):
    resp = client.post("/api/export/lesson", json={"html": ""})
    assert resp.status_code == 422


def test_export_lesson_v1_alias(client):
    pytest = __import__("pytest")
    pytest.importorskip("docx")
    resp = client.post(
        "/api/v1/export/lesson",
        json={"html": "<p>test</p>"},
    )
    assert resp.status_code == 200
