"""ChatMessageRepository：聊天消息数据访问。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cdes.models.chat_message import ChatMessage


class ChatMessageRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def append(
        self,
        *,
        session_id: str,
        role: str,
        content: str,
        references: list[dict[str, Any]] | None = None,
    ) -> ChatMessage:
        msg = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            references_json=json.dumps(references or [], ensure_ascii=False),
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def list_by_session(self, session_id: str, limit: int = 50) -> list[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())
