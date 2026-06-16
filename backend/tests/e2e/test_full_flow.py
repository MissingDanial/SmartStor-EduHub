"""E2E：模拟前端 6 个 fetch 串跑。"""

from __future__ import annotations

import io


def test_full_cdes_flow(client, sample_lesson_payload):
    # 1) 教案生成
    r = client.post("/api/lesson/generate", json=sample_lesson_payload)
    assert r.status_code == 200
    lesson = r.json()
    assert len(lesson["auditCycles"]) == 3

    # 2) 文件上传（解析 syllabus）
    files = {
        "file": (
            "syllabus.txt",
            io.BytesIO("教学大纲：第1讲 导论；第2讲 方法论".encode("utf-8")),
            "text/plain",
        )
    }
    r = client.post("/api/upload/parse", files=files)
    assert r.status_code == 200
    parsed = r.json()
    assert "教学大纲" in parsed["content"]

    # 3) 六维诊断
    r = client.post(
        "/api/diagnose/six-dim",
        json={"docContent": parsed["content"], "diagnosisId": None},
    )
    assert r.status_code == 200
    diag = r.json()
    assert len(diag["dimensions"]) == 6
    assert diag["diagnosisId"].startswith("DIA-")

    # 4) 人工复核
    r = client.post(
        "/api/manual-review/request",
        json={"diagnosisId": diag["diagnosisId"], "disputePoints": ["教学目标C级"]},
    )
    assert r.status_code == 200
    ticket = r.json()
    assert ticket["ticketId"].startswith("REV-")

    # 5) 苏格拉底对话
    r = client.post(
        "/api/chat/socratic",
        json={"message": "我的创新点是什么？", "context": []},
    )
    assert r.status_code == 200
    chat = r.json()
    assert "reply" in chat
    assert chat["sessionId"] is not None

    # 6) 教案导出
    pytest = __import__("pytest")
    pytest.importorskip("docx")
    r = client.post("/api/export/lesson", json={"html": lesson["lesson"]["html"]})
    assert r.status_code == 200
    assert "officedocument" in r.headers["content-type"]


def test_v1_aliases_all_reachable(client, sample_lesson_payload):
    """6 个 v1 别名都 200。"""
    paths_payloads = [
        ("/api/v1/lesson/generate", sample_lesson_payload),
        ("/api/v1/diagnose/six-dim", {"docContent": "x"}),
        ("/api/v1/chat/socratic", {"message": "hi"}),
        ("/api/v1/manual-review/request", {"disputePoints": ["x"]}),
        ("/api/v1/export/lesson", {"html": "<p>x</p>"}),
    ]
    for path, payload in paths_payloads:
        r = client.post(path, json=payload)
        assert r.status_code == 200, f"{path} failed: {r.status_code} {r.text}"
    # upload 走 multipart
    files = {"file": ("a.txt", io.BytesIO(b"x"), "text/plain")}
    r = client.post("/api/v1/upload/parse", files=files)
    assert r.status_code == 200
