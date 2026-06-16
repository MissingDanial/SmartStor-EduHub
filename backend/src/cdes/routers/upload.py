"""文件上传解析路由（薄层）。"""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile

from cdes.core.errors import AppError, ErrorCode
from cdes.schemas.upload import ParseUploadResp
from cdes.services.upload_service import UploadService

router = APIRouter(prefix="/api/upload", tags=["upload"])


@router.post(
    "/parse",
    response_model=ParseUploadResp,
    summary="解析上传文件",
    description="支持 .txt / .docx / .pdf / 其他文本格式；输出截断到 5000 字符。",
)
async def parse_upload(file: UploadFile = File(...)) -> ParseUploadResp:
    if not file.filename:
        raise AppError(ErrorCode.VALIDATION_ERROR, "文件名不能为空", status_code=400)
    data = await file.read()
    svc = UploadService()
    return svc.parse(filename=file.filename, data=data)
