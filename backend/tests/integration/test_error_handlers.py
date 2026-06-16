"""错误处理集成测试。"""

from __future__ import annotations

from cdes.core.errors import AppError, ErrorCode


def test_request_id_header_present(client):
    resp = client.get("/health")
    assert "X-Request-ID" in resp.headers
    rid = resp.headers["X-Request-ID"]
    assert len(rid) >= 6


def test_request_id_custom_header_echoed(client):
    custom = "my-custom-rid-123"
    resp = client.get("/health", headers={"X-Request-ID": custom})
    assert resp.headers["X-Request-ID"] == custom


def test_404_returns_structured_error(client):
    resp = client.get("/api/does-not-exist")
    # FastAPI 默认 404 由我们的 handler 兜住（通过 app.exception_handler(404)）
    # 但 Starlette 404 通常在路由层就 raise，需要在路由里显式处理
    assert resp.status_code in (404, 405)
    if resp.status_code in (404, 405):
        body = resp.json()
        assert body["success"] is False
        assert "error" in body


def test_api_root_redirects_to_docs(client):
    resp = client.get("/api", follow_redirects=False)
    assert resp.status_code in (307, 308)
    assert resp.headers["location"] == "/docs"


def test_app_error_to_response_unit():
    """直接验证 AppError 字段。"""
    e = AppError(ErrorCode.NOT_FOUND, "lesson not found", status_code=404, details={"id": 1})
    assert e.code == "NOT_FOUND"
    assert e.status_code == 404
    assert e.details == {"id": 1}
    assert "lesson not found" in str(e)


def test_validation_error_envelope(client):
    resp = client.post("/api/lesson/generate", json={})
    assert resp.status_code == 422
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "request_id" in body["error"]
    assert "errors" in body["error"]["details"]
