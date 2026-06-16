"""Upload Router 集成测试。"""

from __future__ import annotations

import io


def test_upload_parse_txt(client):
    files = {"file": ("hello.txt", io.BytesIO("这是教案内容".encode("utf-8")), "text/plain")}
    resp = client.post("/api/upload/parse", files=files)
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["filename"] == "hello.txt"
    assert "教案内容" in body["content"]


def test_upload_parse_v1_alias(client):
    files = {"file": ("a.md", io.BytesIO("# 标题".encode()), "text/markdown")}
    resp = client.post("/api/v1/upload/parse", files=files)
    assert resp.status_code == 200


def test_upload_no_file(client):
    resp = client.post("/api/upload/parse")
    assert resp.status_code == 422


def test_upload_empty_filename(client):
    # 空 filename 在 multipart 解析阶段就被 FastAPI 拒了（422 是合理响应）
    files = {"file": ("", io.BytesIO(b"x"), "text/plain")}
    resp = client.post("/api/upload/parse", files=files)
    assert resp.status_code == 422
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
