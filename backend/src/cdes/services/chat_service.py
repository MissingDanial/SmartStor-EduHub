"""ChatService：苏格拉底式对话。"""

from __future__ import annotations

import uuid

from cdes.rag.retriever import Retriever
from cdes.repositories.chat_message_repo import ChatMessageRepository
from cdes.schemas.chat import SocraticReq, SocraticResp

_SOCRATIC_TEMPLATES: list[tuple[str, str]] = [
    ("创新点", "您的创新点原始动机是什么？是基于学情数据的痛点还是课程高阶目标？"),
    ("BOPPPS", "BOPPPS模型的关键在于参与式学习环节，您准备设计什么样的互动来支撑教学目标？"),
    ("学情", "学情诊断是教学设计的起点，您打算用哪些定量/定性数据来刻画当前学生？"),
    ("评价", "您计划用怎样的评价量规来衡量教学目标的达成？请说明形成性与总结性评价的组合。"),
    ("思政", "思政元素要自然渗透而非生硬植入，您打算在哪一个教学环节切入？切入点与学科核心概念如何呼应？"),
    ("PBL", "PBL 项目式学习中驱动性问题至关重要，您准备用什么样的真实问题来驱动学生探究？"),
    ("对分", "对分课堂强调'讲授—内化—讨论'三阶段，您打算如何控制各阶段的时间分配？"),
]


def _socratic_reply(message: str) -> str:
    for kw, reply in _SOCRATIC_TEMPLATES:
        if kw in message:
            return reply
    return "请进一步解释：您认为现有方案哪个环节证据链最薄弱？我可以引用获奖案例帮您诊断逻辑漏洞。"


def _bound_ids(req: SocraticReq) -> dict[str, str]:
    return {
        key: value
        for key, value in {
            "lessonId": req.lessonId,
            "diagnosisId": req.diagnosisId,
            "reviewTicketId": req.reviewTicketId,
        }.items()
        if value
    }


def _session_id(req: SocraticReq, bound_ids: dict[str, str]) -> str:
    if req.sessionId:
        return req.sessionId
    if bound_ids:
        prefix = ":".join(f"{key}={value}" for key, value in bound_ids.items())
        return f"chat-{prefix}"
    return f"chat-{uuid.uuid4().hex[:8]}"


class ChatService:
    def __init__(self, db, retriever: Retriever | None = None) -> None:
        self.db = db
        self.repo = ChatMessageRepository(db)
        self.retriever = retriever

    def chat(self, req: SocraticReq) -> SocraticResp:
        bound_ids = _bound_ids(req)
        session_id = _session_id(req, bound_ids)

        references: list[dict] = []
        if self.retriever is not None:
            try:
                references = self.retriever.search(req.message, top_k=3)
            except Exception:
                references = []

        reply = _socratic_reply(req.message)
        if references:
            reply += " [参考案例: " + "、".join(
                r.get("name", "?") for r in references[:2]
            ) + "]"
        if bound_ids:
            binding_text = "、".join(
                f"{key}={value}" for key, value in bound_ids.items()
            )
            reply = f"已关联{binding_text}。{reply}"

        try:
            self.repo.append(
                session_id=session_id,
                role="user",
                content=req.message,
                references=[],
            )
            self.repo.append(
                session_id=session_id,
                role="assistant",
                content=reply,
                references=references,
            )
        except Exception:
            pass

        return SocraticResp(
            success=True,
            reply=reply,
            references=references,
            sessionId=session_id,
            lessonId=req.lessonId,
            diagnosisId=req.diagnosisId,
            reviewTicketId=req.reviewTicketId,
            boundIds=bound_ids,
        )
