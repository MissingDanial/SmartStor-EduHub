"""Diagnosis Router 集成测试。"""

from __future__ import annotations


def test_six_dim_diagnose(client):
    resp = client.post(
        "/api/diagnose/six-dim",
        json={"docContent": "测试教案内容", "diagnosisId": None},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert len(body["dimensions"]) == 6
    dim_names = [d["name"] for d in body["dimensions"]]
    assert "教学目标" in dim_names
    assert "教学内容" in dim_names
    # 每次落库，diagnosisId 应被分配
    assert body["diagnosisId"] is not None
    assert body["diagnosisId"].startswith("DIA-")


def test_six_dim_diagnose_v1_alias(client):
    resp = client.post(
        "/api/v1/diagnose/six-dim",
        json={"docContent": "x"},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True


def test_six_dim_diagnose_empty_doc(client):
    resp = client.post(
        "/api/diagnose/six-dim",
        json={"docContent": ""},
    )
    assert resp.status_code == 200
    assert len(resp.json()["dimensions"]) == 6
