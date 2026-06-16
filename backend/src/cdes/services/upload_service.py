"""UploadService：文件上传解析。"""

from __future__ import annotations

from cdes.core.config import get_settings
from cdes.core.errors import AppError, ErrorCode
from cdes.parsers.registry import choose_parser
from cdes.schemas.upload import ParseUploadResp


class UploadService:
    def __init__(self) -> None:
        self._settings = get_settings()

    def parse(self, *, filename: str, data: bytes) -> ParseUploadResp:
        if not filename:
            raise AppError(ErrorCode.VALIDATION_ERROR, "文件名不能为空", status_code=400)
        if len(data) > self._settings.max_upload_bytes:
            raise AppError(
                ErrorCode.UPLOAD_TOO_LARGE,
                f"文件超过限制 {self._settings.max_upload_bytes} 字节",
                status_code=413,
            )
        parser = choose_parser(filename)
        text = parser.parse(filename, data)
        # 截断到配置字符数（保持与原 app.py 一致）
        truncated = text[: self._settings.upload_truncate_chars]
        return ParseUploadResp(
            success=True,
            filename=filename,
            content=truncated,
        )
