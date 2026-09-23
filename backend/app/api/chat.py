from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.models import Document
from app.user_models import User
from app.services.answer_service import generate_answer, translate_for_speech
from app.services.context_builder_service import build_context
from app.services.conversation_service import (
    add_message,
    build_conversation_history,
    create_conversation,
    get_conversation,
    get_recent_messages,
)
from app.services.query_reformulation_service import reformulate_query
from app.services.reranking_service import rerank_chunks
from app.services.search_service import search_hybrid_chunks

router = APIRouter()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    question: str
    answer: str
    sources: list[dict[str, Any]]
    source_count: int


class SpeechTranslationRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=20000)
    target_language: str = Field(default="en-US", pattern="^(en-US|kn-IN)$")


class SpeechTranslationResponse(BaseModel):
    text: str
    target_language: str


@router.post("/translate", response_model=SpeechTranslationResponse)
def translate_speech(
    request: SpeechTranslationRequest,
    user: User = Depends(get_current_user),
):
    try:
        translated = translate_for_speech(request.text, request.target_language)
        return SpeechTranslationResponse(
            text=translated,
            target_language=request.target_language,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Speech translation failed: {str(exc)}",
        ) from exc


@router.post("/", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty.",
        )

    try:
        if request.conversation_id:
            conversation = get_conversation(db, request.conversation_id, user.id)
            if conversation is None:
                raise HTTPException(status_code=404, detail="Conversation not found.")
        else:
            conversation = create_conversation(db, user_id=user.id, title=question[:100])

        history = build_conversation_history(
            get_recent_messages(db, conversation, limit=10)
        )
        retrieval_query = reformulate_query(
            question=question,
            conversation_history=history,
        )
        add_message(db, conversation, "user", question)

        retrieved_chunks = search_hybrid_chunks(
            db=db,
            query=retrieval_query,
            top_k=request.top_k,
            user_id=user.id,
        )

        if not retrieved_chunks:
            answer = (
                "I could not find relevant information in the uploaded documents."
            )
            add_message(db, conversation, "assistant", answer, sources=[])
            return ChatResponse(
                conversation_id=conversation.conversation_id,
                question=question,
                answer=answer,
                sources=[],
                source_count=0,
            )

        reranked_chunks = rerank_chunks(
            query=retrieval_query,
            chunks=retrieved_chunks,
            top_k=request.top_k,
        )

        context_result = build_context(
            chunks=reranked_chunks,
            max_sources=request.top_k,
        )

        context = context_result["context"]
        sources = context_result["sources"]

        if not context:
            answer = (
                "I could not find enough relevant information in the uploaded documents."
            )
            add_message(db, conversation, "assistant", answer, sources=[])
            return ChatResponse(
                conversation_id=conversation.conversation_id,
                question=question,
                answer=answer,
                sources=[],
                source_count=0,
            )

        answer = generate_answer(
            question=question,
            context=context,
            conversation_history=history,
        )

        add_message(
            db,
            conversation,
            "assistant",
            answer,
            sources=sources,
        )

        return ChatResponse(
            conversation_id=conversation.conversation_id,
            question=question,
            answer=answer,
            sources=sources,
            source_count=len(sources),
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Chat processing failed: {str(exc)}",
        ) from exc
