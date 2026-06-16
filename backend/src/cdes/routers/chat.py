"""Chat 苏格拉底对话路由（薄层）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from cdes.db.session import get_db
from cdes.schemas.chat import SocraticReq, SocraticResp
from cdes.services.chat_service import ChatService

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post(
    "/socratic",
    response_model=SocraticResp,
    summary="苏格拉底式引导对话",
    description="根据用户提问 + 历史 context，从知识库检索参考并生成引导性问题。",
)
def socratic_chat(
    req: SocraticReq,
    db: Session = Depends(get_db),
) -> SocraticResp:
    svc = ChatService(db=db)
    return svc.chat(req)
