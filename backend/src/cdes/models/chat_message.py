"""ChatMessage 苏格拉底对话消息 ORM。"""

from __future__ import annotations

from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from cdes.db.base import Base, TimestampMixin


class ChatMessage(Base, TimestampMixin):
    """对话历史消息。session_id 标识一次会话（前端可传 sessionKey 或后端生成）。"""

    __tablename__ = "chat_messages"
    __table_args__ = (Index("ix_chat_session_time", "session_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    role: Mapped[str] = mapped_column(String(10))  # user / assistant
    content: Mapped[str] = mapped_column(Text, default="")
    references_json: Mapped[str] = mapped_column(Text, default="[]")
