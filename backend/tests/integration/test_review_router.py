"""Review Router 集成测试。"""

from __future__ import annotations


def test_manual_review_request(client):
    resp = client.post(
        "/api/manual-review/request",
        json={"diagnosisId": "DIA-FAKE-1234", "disputePoints": ["维度1评估不准"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["ticketId"].startswith("REV-")
    assert body["status"] == "pending"
    assert "24h" in body["message"]


def test_manual_review_request_v1_alias(client):
    resp = client.post(
        "/api/v1/manual-review/request",
        json={"disputePoints": ["x"]},
    )
    assert resp.status_code == 200


def test_manual_review_request_empty_dispute_points(client):
    resp = client.post(
        "/api/manual-review/request",
        json={"disputePoints": []},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
