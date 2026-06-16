"""Lesson 教案生成路由（薄层）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from cdes.db.session import get_db
from cdes.schemas.lesson import GenerateLessonReq, GenerateLessonResp
from cdes.services.lesson_service import LessonService

router = APIRouter(prefix="/api/lesson", tags=["lesson"])


@router.post(
    "/generate",
    response_model=GenerateLessonResp,
    summary="生成教案（含 LangGraph 自审循环）",
    description="调用 LangGraph 工作流：检索 → 起草 → 自审 → 修订 → 定稿，最多 3 轮自审。",
)
def generate_lesson(
    req: GenerateLessonReq,
    db: Session = Depends(get_db),
) -> GenerateLessonResp:
    svc = LessonService(db=db)
    return svc.generate(req)
