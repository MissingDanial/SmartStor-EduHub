"""Chat Router 集成测试。"""

from __future__ import annotations


def test_socratic_chat_basic(client):
    resp = client.post(
        "/api/chat/socratic",
        json={"message": "我的创新点是什么？", "context": []},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert "reply" in body
    assert isinstance(body["references"], list)
    assert "sessionId" in body
    assert body["sessionId"] is not None


def test_socratic_chat_with_session_id(client):
    resp = client.post(
        "/api/chat/socratic",
        json={"message": "BOPPPS 怎么用", "context": [], "sessionId": "test-session-1"},
    )
    assert resp.status_code == 200
    assert resp.json()["sessionId"] == "test-session-1"


def test_socratic_chat_binds_business_ids(client):
    resp = client.post(
        "/api/chat/socratic",
        json={
            "message": "请基于这份教案继续追问",
            "lessonId": "LES-TEST",
            "diagnosisId": "DIA-TEST",
            "reviewTicketId": "REV-TEST",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["lessonId"] == "LES-TEST"
    assert body["diagnosisId"] == "DIA-TEST"
    assert body["reviewTicketId"] == "REV-TEST"
    assert body["boundIds"] == {
        "lessonId": "LES-TEST",
        "diagnosisId": "DIA-TEST",
        "reviewTicketId": "REV-TEST",
    }
    assert "LES-TEST" in body["sessionId"]
    assert "已关联" in body["reply"]


def test_socratic_chat_validation_error(client):
    resp = client.post("/api/chat/socratic", json={"context": []})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_socratic_chat_v1_alias(client):
    resp = client.post(
        "/api/v1/chat/socratic",
        json={"message": "创新点"},
    )
    assert resp.status_code == 200
