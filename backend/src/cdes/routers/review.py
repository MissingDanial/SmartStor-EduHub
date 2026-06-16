"""人工复核路由（薄层）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from cdes.db.session import get_db
from cdes.schemas.review import ManualReviewReq, ManualReviewResp
from cdes.services.review_service import ReviewService

router = APIRouter(prefix="/api/manual-review", tags=["manual-review"])


@router.post(
    "/request",
    response_model=ManualReviewResp,
    summary="提交人工复核请求",
    description="用户对自动诊断结果有异议时，提交 disputePoints 生成工单。",
)
def request_review(
    req: ManualReviewReq,
    db: Session = Depends(get_db),
) -> ManualReviewResp:
    svc = ReviewService(db=db)
    return svc.request_review(req)
