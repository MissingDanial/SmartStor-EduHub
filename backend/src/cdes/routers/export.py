"""教案导出路由（薄层）。"""

from __future__ import annotations

import re
import urllib.parse

from fastapi import APIRouter
from fastapi.responses import Response

from cdes.schemas.export import ExportReq
from cdes.services.export_service import ExportService

router = APIRouter(prefix="/api/export", tags=["export"])


_FILENAME_RE = re.compile(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', re.IGNORECASE)


def _ascii_safe_filename(name: str) -> str:
    """把非 ASCII 字符替换成下划线，得到 latin-1 安全的 fallback。"""
    return "".join(c if ord(c) < 128 else "_" for c in name) or "download"


@router.post(
    "/lesson",
    summary="导出教案为 docx",
    description="接收 HTML，返回二进制 docx 文件流；带 Content-Disposition 头供前端下载。",
    responses={
        200: {
            "content": {
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {},
                "text/plain": {},
            },
            "description": "教案文件二进制流",
        }
    },
)
def export_lesson(req: ExportReq) -> Response:
    svc = ExportService()
    blob, filename, mimetype = svc.export(html=req.html, fmt="docx")
    safe_name = _ascii_safe_filename(filename)
    encoded = urllib.parse.quote(filename, safe="")
    # RFC 5987：双语法兼容老/新浏览器
    content_disposition = (
        f"attachment; filename=\"{safe_name}\"; filename*=UTF-8''{encoded}"
    )
    headers = {
        "Content-Disposition": content_disposition,
        "X-Filename": safe_name,
    }
    return Response(content=blob, media_type=mimetype, headers=headers)
