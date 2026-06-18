"""ChatService：苏格拉底式对话（mock + LLM 双模式）。"""

from __future__ import annotations

import json
import uuid

from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger
from cdes.rag.llm.factory import get_llm_provider
from cdes.rag.llm.provider import LLMProvider
from cdes.rag.prompts import SOCRATIC_SYSTEM, SOCRATIC_USER
from cdes.rag.retriever import Retriever, get_default_retriever
from cdes.repositories.chat_message_repo import ChatMessageRepository
from cdes.schemas.chat import SocraticReq, SocraticResp

log = get_logger("chat.service")

_SOCRATIC_TEMPLATES: list[tuple[str, str]] = [
    ("创新点", "您的创新点原始动机是什么？是基于学情数据的痛点还是课程高阶目标？"),
    ("BOPPPS", "BOPPPS模型的关键在于参与式学习环节，您准备设计什么样的互动来支撑教学目标？"),
    ("学情", "学情诊断是教学设计的起点，您打算用哪些定量/定性数据来刻画当前学生？"),
    ("评价", "您计划用怎样的评价量规来衡量教学目标的达成？请说明形成性与总结性评价的组合。"),
    ("思政", "思政元素要自然渗透而非生硬植入，您打算在哪一个教学环节切入？切入点与学科核心概念如何呼应？"),
    ("PBL", "PBL 项目式学习中驱动性问题至关重要，您准备用什么样的真实问题来驱动学生探究？"),
    ("对分", "对分课堂'讲授—内化—讨论'三阶段，您打算如何控制各阶段的时间分配？"),
]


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
    def __init__(
        self,
        db,
        llm: LLMProvider | None = None,
        retriever: Retriever | None = None,
    ) -> None:
        self.db = db
        self.repo = ChatMessageRepository(db)
        self.llm = llm or get_llm_provider()
        self.retriever = retriever

    def _use_mock(self) -> bool:
        return getattr(self.llm, "name", "") == "mock"

    def _ensure_retriever(self) -> Retriever:
        if self.retriever is not None:
            return self.retriever
        try:
            from cdes.rag.hybrid_retriever import get_hybrid_retriever

            self.retriever = get_hybrid_retriever()
        except Exception:
            log.warning("chat.retriever_fallback")
            self.retriever = get_default_retriever()
        return self.retriever

    def _build_history(self, session_id: str, current_message: str) -> str:
        """从 DB 读取历史对话，拼接成 prompt 可用的文本。"""
        try:
            past = self.repo.list_by_session(session_id, limit=20)
        except Exception:
            past = []
        if not past:
            return f"教师（本轮首次提问）: {current_message}"
        lines: list[str] = []
        for msg in past:
            role_label = "教师" if msg.role == "user" else "苏格拉底导师"
            lines.append(f"{role_label}: {msg.content}")
        lines.append(f"教师（本轮最新提问）: {current_message}")
        return "\n".join(lines)

    def _retrieve_context(self, message: str) -> list[dict]:
        """从知识库检索相关参考案例。"""
        retriever = self._ensure_retriever()
        try:
            refs = retriever.search(message, top_k=3)
            return [
                {
                    "id": getattr(r, "id", "?"),
                    "content": getattr(r, "content", ""),
                    "score": getattr(r, "score", 0.0),
                }
                for r in refs
            ]
        except Exception:
            return []

    def _build_bound_info(self, bound_ids: dict[str, str]) -> str:
        if not bound_ids:
            return "无"
        parts = []
        for key, value in bound_ids.items():
            label = {"lessonId": "教案", "diagnosisId": "诊断", "reviewTicketId": "复核单"}.get(key, key)
            parts.append(f"{label}={value}")
        return "、".join(parts)

    # ── mock 路径 ──────────────────────────────────────────
    def _mock_reply(self, message: str) -> str:
        for kw, reply in _SOCRATIC_TEMPLATES:
            if kw in message:
                return reply
        return "请进一步解释：您认为现有方案哪个环节证据链最薄弱？我可以引用获奖案例帮您诊断逻辑漏洞。"

    # ── LLM 路径 ───────────────────────────────────────────
    def _llm_reply(
        self, req: SocraticReq, bound_ids: dict[str, str], session_id: str
    ) -> tuple[str, list[dict]]:
        refs = self._retrieve_context(req.message)
        context_json = json.dumps(refs, ensure_ascii=False, indent=2)
        bound_info = self._build_bound_info(bound_ids)
        history_text = self._build_history(session_id, req.message)

        reply = self.llm.invoke(
            system=SOCRATIC_SYSTEM,
            user=SOCRATIC_USER.format(
                conversation_history=history_text,
                message=req.message,
                context_refs=context_json,
                bound_info=bound_info,
            ),
            max_tokens=512,
            temperature=0.7,
        )
        return reply.strip(), refs

    # ── 主入口 ─────────────────────────────────────────────
    def chat(self, req: SocraticReq) -> SocraticResp:
        bound_ids = _bound_ids(req)
        session_id = _session_id(req, bound_ids)

        # 生成回复
        if self._use_mock():
            reply = self._mock_reply(req.message)
            references: list[dict] = []
        else:
            try:
                reply, references = self._llm_reply(req, bound_ids, session_id)
            except AppError:
                raise
            except Exception as exc:
                log.error("chat.llm_failed", error=str(exc), exc_info=True)
                raise AppError(
                    ErrorCode.LLM_ERROR,
                    "苏格拉底对话生成失败",
                    status_code=502,
                ) from exc

        # 绑定业务前缀
        if bound_ids:
            binding_text = "、".join(
                f"{key}={value}" for key, value in bound_ids.items()
            )
            reply = f"已关联{binding_text}。{reply}"

        # 持久化聊天消息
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
            log.warning("chat.persist_failed")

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
