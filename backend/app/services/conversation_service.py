import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.conversation_models import Conversation, ConversationMessage


def create_conversation(
    db: Session,
    user_id: int,
    title: str | None = None,
) -> Conversation:
    conversation = Conversation(
        conversation_id=str(uuid.uuid4()),
        user_id=user_id,
        title=title,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation(
    db: Session,
    conversation_id: str,
    user_id: int,
) -> Conversation | None:
    statement = select(Conversation).where(
        Conversation.conversation_id == conversation_id,
        Conversation.user_id == user_id,
    )
    return db.execute(statement).scalar_one_or_none()


def add_message(
    db: Session,
    conversation: Conversation,
    role: str,
    content: str,
    sources: list[dict[str, Any]] | None = None,
) -> ConversationMessage:
    if role not in {"user", "assistant"}:
        raise ValueError("Message role must be 'user' or 'assistant'.")

    message = ConversationMessage(
        conversation_id=conversation.id,
        role=role,
        content=content,
        sources=json.dumps(sources, ensure_ascii=False) if sources else None,
    )
    conversation.updated_at = datetime.utcnow()
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_recent_messages(
    db: Session,
    conversation: Conversation,
    limit: int = 10,
) -> list[ConversationMessage]:
    if limit <= 0:
        raise ValueError("Message limit must be greater than zero.")

    statement = (
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation.id)
        .order_by(ConversationMessage.created_at.desc(), ConversationMessage.id.desc())
        .limit(limit)
    )
    messages = list(db.execute(statement).scalars().all())
    messages.reverse()
    return messages


def build_conversation_history(
    messages: list[ConversationMessage],
) -> str:
    return "\n\n".join(
        f"{message.role.upper()}:\n{message.content}" for message in messages
    ).strip()