"""文件上传 Pydantic Schema。"""

from __future__ import annotations

from pydantic import BaseModel


class ParseUploadResp(BaseModel):
    """POST /api/upload/parse 响应体。"""

    success: bool = True
    filename: str
    content: str
    request_id: str | None = None
