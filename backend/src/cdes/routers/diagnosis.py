"""六维诊断路由（薄层）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from cdes.db.session import get_db
from cdes.schemas.diagnosis import SixDimReq, SixDimResp
from cdes.services.diagnosis_service import DiagnosisService

router = APIRouter(prefix="/api/diagnose", tags=["diagnose"])


@router.post(
    "/six-dim",
    response_model=SixDimResp,
    summary="六维诊断",
    description="对教学设计进行 6 维度（目标/内容/模型/方法/组织/评价）评估，返回等级与改进建议。",
)
def six_dim_diagnose(
    req: SixDimReq,
    db: Session = Depends(get_db),
) -> SixDimResp:
    svc = DiagnosisService(db=db)
    return svc.diagnose(req)
